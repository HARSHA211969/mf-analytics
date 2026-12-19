// Day 7 - Build reports/Bluestock_MF_Presentation.pptx (12 slides) with pptxgenjs.
// Run:  python scripts/presentation_data.py && node scripts/build_presentation.js
const path = require("path");
const fs = require("fs");
const pptxgen = require("pptxgenjs");
const React = require("react");
const ReactDOMServer = require("react-dom/server");
const sharp = require("sharp");
const fa = require("react-icons/fa");
const { applyTheme } = require("/mnt/skills/public/pptx/scripts/apply_theme.js");

const ROOT = path.resolve(__dirname, "..");
const D = JSON.parse(fs.readFileSync(path.join(ROOT, "reports/presentation_data.json"), "utf8"));
const OUT = path.join(ROOT, "reports/Bluestock_MF_Presentation.pptx");

const THEME = {
  name: "Bluestock",
  headFontFace: "Arial",
  bodyFontFace: "Calibri",
  colors: {
    dk1: "191919", lt1: "FFFFFF", dk2: "0B2545", lt2: "F3F6FB",
    accent1: "257DE0", accent2: "F5A623", accent3: "00B894", accent4: "F47230",
    accent5: "6A4CE2", accent6: "EC4647", hlink: "257DE0", folHlink: "6A4CE2",
  },
};
const HEX = THEME.colors;
const GREY = "666666";

async function icon(Comp, color = "FFFFFF") {
  const svg = ReactDOMServer.renderToStaticMarkup(React.createElement(Comp, { color: "#" + color, size: 256 }));
  const buf = await sharp(Buffer.from(svg)).png().toBuffer();
  return "image/png;base64," + buf.toString("base64");
}

(async () => {
  const pres = new pptxgen();
  pres.layout = "LAYOUT_WIDE"; // 13.333 x 7.5 in
  pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
  pres.author = "Akula Guru Sai Harsha";
  pres.company = "Bluestock Fintech";
  pres.title = "Mutual Fund Analytics Platform";
  const C = pres.SchemeColor;

  // ---------- layouts ----------
  pres.defineSlideMaster({
    title: "DARK",
    background: { color: HEX.dk2 },
    objects: [
      { placeholder: { options: { name: "title", type: "title", x: 0.8, y: 2.3, w: 11.7, h: 1.4, fontSize: 44, bold: true, align: "left",
          color: C.background1, valign: "middle", margin: 0 }, text: "" } },
      { placeholder: { options: { name: "body", type: "body", x: 0.8, y: 3.8, w: 11.7, h: 1.0, fontSize: 20, align: "left",
          color: C.background2, valign: "top", margin: 0 }, text: "" } },
    ],
  });
  pres.defineSlideMaster({
    title: "CONTENT",
    background: { color: HEX.lt1 },
    margin: [0.5, 0.6, 0.6, 0.6],
    objects: [
      { placeholder: { options: { name: "title", type: "title", x: 0.6, y: 0.35, w: 12.1, h: 0.85, fontSize: 32, bold: true, align: "left",
          color: C.text2, valign: "middle", margin: 0 }, text: "" } },
      { text: { text: "Bluestock Fintech  |  Mutual Fund Analytics Capstone",
          options: { x: 0.6, y: 7.0, w: 8, h: 0.3, fontSize: 10, color: GREY, margin: 0 } } },
    ],
    slideNumber: { x: 12.2, y: 7.0, w: 0.5, h: 0.3, fontSize: 10, color: GREY, align: "right" },
  });

  const chartText = { catAxisLabelColor: GREY, valAxisLabelColor: GREY, catAxisLabelFontSize: 11, valAxisLabelFontSize: 10,
    catAxisLabelFontFace: "+mn-lt", valAxisLabelFontFace: "+mn-lt", dataLabelFontFace: "+mn-lt", titleFontFace: "+mn-lt",
    dataLabelFontSize: 10, dataLabelColor: "191919", titleColor: HEX.dk2, titleFontSize: 14,
    valGridLine: { color: "E6E6E6", size: 0.75 }, catGridLine: { style: "none" } };

  const card = (slide, x, y, w, h, name) =>
    slide.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h, rectRadius: 0.08, fill: { color: C.background2 },
      line: { color: "D5DDE8", width: 0.75 }, objectName: name });

  const stat = (slide, x, y, w, big, label, color = C.accent1) => {
    slide.addText(big, { x, y, w, h: 0.75, fontSize: 36, bold: true, color, margin: 0, isTextBox: true, fontFace: "Arial" });
    slide.addText(label, { x, y: y + 0.75, w, h: 0.6, fontSize: 13, color: GREY, margin: 0, valign: "top", isTextBox: true });
  };

  const iconRow = async (slide, x, y, w, Comp, head, body, fill = C.accent1) => {
    slide.addShape(pres.shapes.OVAL, { x, y, w: 0.6, h: 0.6, fill: { color: fill }, line: { type: "none" } });
    slide.addImage({ data: await icon(Comp), x: x + 0.15, y: y + 0.15, w: 0.3, h: 0.3 });
    slide.addText([{ text: head, options: { bold: true, color: HEX.dk2, fontSize: 15, breakLine: true } },
                   { text: body, options: { color: "333333", fontSize: 13 } }],
      { x: x + 0.8, y: y - 0.05, w: w - 0.8, h: 0.95, margin: 0, valign: "top", isTextBox: true, paraSpaceAfter: 2 });
  };

  // ---------- 1. title ----------
  pres.addSection({ title: "Introduction" });
  let s = pres.addSlide({ masterName: "DARK", sectionTitle: "Introduction" });
  s.addText([{ text: "BLUESTOCK ", options: { color: "FFFFFF" } }, { text: "FINTECH", options: { color: HEX.accent2 } }],
    { x: 0.8, y: 0.8, w: 8, h: 0.6, fontSize: 24, bold: true, margin: 0, isTextBox: true, fontFace: "Arial" });
  s.addText("Mutual Fund Analytics Platform", { placeholder: "title" });
  s.addText("End-to-end ETL pipeline, SQL database, risk analytics and an interactive dashboard for 40 Indian mutual fund schemes",
    { placeholder: "body" });
  s.addText("Akula Guru Sai Harsha  |  Capstone Project I  |  December 2026",
    { x: 0.8, y: 6.3, w: 11, h: 0.4, fontSize: 14, color: "C9D3E3", margin: 0, isTextBox: true });
  s.addNotes("Introduce the project: a full-stack analytics platform for Bluestock Fintech built in 7 days.");

  // ---------- 2. problem & objective ----------
  s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Introduction" });
  s.addText("Fragmented data makes fund selection hard", { placeholder: "title" });
  s.addText("THE PROBLEM", { x: 0.6, y: 1.45, w: 5.6, h: 0.35, fontSize: 13, bold: true, color: C.accent4, margin: 0, isTextBox: true, charSpacing: 1 });
  await iconRow(s, 0.6, 1.95, 5.9, fa.FaPuzzlePiece, "Scattered sources", "NAV, AUM, SIP flows and holdings sit in different AMFI formats", C.accent4);
  await iconRow(s, 0.6, 3.05, 5.9, fa.FaBalanceScale, "No like-for-like comparison", "Sharpe, alpha and beta need heavy transformation of raw NAV", C.accent4);
  await iconRow(s, 0.6, 4.15, 5.9, fa.FaUserFriends, "Investor behaviour unseen", "Little visibility into how demographics shape SIPs and redemptions", C.accent4);
  await iconRow(s, 0.6, 5.25, 5.9, fa.FaFileAlt, "Slow, static reporting", "Monthly PDFs take days; stakeholders need self-service dashboards", C.accent4);
  card(s, 7.0, 1.45, 5.7, 5.25, "objective-card");
  s.addText("WHAT WE BUILT", { x: 7.35, y: 1.7, w: 5, h: 0.35, fontSize: 13, bold: true, color: C.accent1, margin: 0, isTextBox: true, charSpacing: 1 });
  s.addText([
    { text: "Automated ETL pipeline: raw CSVs + live API to a SQLite star schema", options: { bullet: true, breakLine: true } },
    { text: "Risk-return metrics and a 0-100 fund scorecard", options: { bullet: true, breakLine: true } },
    { text: "Benchmark, VaR, cohort and concentration analytics", options: { bullet: true, breakLine: true } },
    { text: "4-page interactive dashboard with filters and drill-through", options: { bullet: true, breakLine: true } },
    { text: "Report, data dictionary and reproducible code", options: { bullet: true } },
  ], { x: 7.35, y: 2.2, w: 5.1, h: 3.0, fontSize: 15, color: "191919", paraSpaceAfter: 8, margin: 0, valign: "top", isTextBox: true });
  stat(s, 7.35, 5.25, 2.4, "8 / 8", "objectives met");
  stat(s, 9.9, 5.25, 2.6, "~40 s", "full pipeline rebuild");

  // ---------- 3. data sources ----------
  pres.addSection({ title: "Data and pipeline" });
  s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Data and pipeline" });
  s.addText("10 datasets, 87K+ rows, 4.4 years of NAV", { placeholder: "title" });
  const ds = [["Fund master", "40"], ["NAV history", "46,000"], ["AUM by AMC", "90"], ["SIP inflows", "48"], ["Category inflows", "144"],
              ["Folio counts", "21"], ["Scheme performance", "40"], ["Investor transactions", "32,778"], ["Portfolio holdings", "322"], ["Benchmark indices", "8,050"]];
  ds.forEach(([n, r], i) => {
    const col = i % 5, row = Math.floor(i / 5);
    const x = 0.6 + col * 2.46, y = 1.5 + row * 1.55;
    card(s, x, y, 2.3, 1.35, "ds-" + i);
    s.addText(r, { x: x + 0.2, y: y + 0.15, w: 1.9, h: 0.6, fontSize: 26, bold: true, color: C.accent1, margin: 0, isTextBox: true, fontFace: "Arial" });
    s.addText(n, { x: x + 0.2, y: y + 0.78, w: 1.9, h: 0.4, fontSize: 13, color: "333333", margin: 0, isTextBox: true });
  });
  s.addText([
    { text: "Sources: ", options: { bold: true } },
    { text: "AMFI India, mfapi.in (live NAV API), NSE/BSE indices.  " },
    { text: "Quality checks: ", options: { bold: true } },
    { text: "all 40 codes join across datasets; 880 SIPs below scheme minimum flagged; an SIP-registration spike (46 lakh in Apr 2025) isolated; 5 of 6 scheme codes in the brief map to different funds on the live API (schemes renamed to \"Large Cap\")." },
  ], { x: 0.6, y: 4.75, w: 12.1, h: 1.6, fontSize: 14, color: "191919", margin: 0, valign: "top", isTextBox: true });

  // ---------- 4. architecture ----------
  s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Data and pipeline" });
  s.addText("A 5-layer pipeline from raw files to dashboard", { placeholder: "title" });
  const stages = [
    [fa.FaDownload, "Extract", "10 CSVs + live mfapi.in NAV; profiling and validation", C.accent1],
    [fa.FaCogs, "Transform", "Clean, de-duplicate, business-day NAV, daily returns, flags", C.accent3],
    [fa.FaDatabase, "Load", "SQLite star schema: 2 dimensions, 9 facts, indexed", C.accent5],
    [fa.FaChartLine, "Analyse", "10 SQL queries, metrics, VaR, cohorts, HHI", C.accent4],
    [fa.FaDesktop, "Visualise", "22 charts, 4-page Streamlit dashboard", C.accent2],
  ];
  for (let i = 0; i < stages.length; i++) {
    const [Ic, head, body, col] = stages[i];
    const x = 0.6 + i * 2.5;
    card(s, x, 1.6, 2.15, 3.1, "stage-" + i);
    s.addShape(pres.shapes.OVAL, { x: x + 0.72, y: 1.85, w: 0.7, h: 0.7, fill: { color: col }, line: { type: "none" } });
    s.addImage({ data: await icon(Ic), x: x + 0.9, y: 2.03, w: 0.34, h: 0.34 });
    s.addText(head, { x: x + 0.1, y: 2.7, w: 1.95, h: 0.45, fontSize: 17, bold: true, color: HEX.dk2, align: "center", margin: 0, isTextBox: true });
    s.addText(body, { x: x + 0.15, y: 3.15, w: 1.85, h: 1.4, fontSize: 13, color: "333333", align: "center", margin: 0, valign: "top", isTextBox: true });
    if (i < stages.length - 1)
      s.addShape(pres.shapes.RIGHT_ARROW, { x: x + 2.18, y: 2.95, w: 0.3, h: 0.35, fill: { color: "C4C4C4" }, line: { type: "none" } });
  }
  s.addText([
    { text: "run_pipeline.py ", options: { bold: true, fontFace: "Courier New" } },
    { text: "runs all seven steps in order, stops on the first error and rebuilds every table, metric and chart from a clean clone in about 40 seconds. Star schema: dim_fund and dim_date around fact_nav, fact_transactions, fact_benchmark, fact_performance and five more fact tables." },
  ], { x: 0.6, y: 5.1, w: 12.1, h: 1.3, fontSize: 14, color: "191919", margin: 0, valign: "top", isTextBox: true });

  // ---------- 5. EDA: SIP ----------
  pres.addSection({ title: "Insights" });
  s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Insights" });
  s.addText("SIP inflows grew 2.7x in four years", { placeholder: "title" });
  s.addChart(pres.charts.LINE, [{ name: "SIP inflow (Rs Cr)", labels: D.sip.labels, values: D.sip.values }], {
    x: 0.6, y: 1.4, w: 8.4, h: 5.3, ...chartText, chartColors: [HEX.accent1], lineSize: 2.5, lineDataSymbol: "none",
    showLegend: false, showTitle: true, title: "Monthly SIP inflow, Rs crore (Jan 2022 - Dec 2025)", valAxisLabelFormatCode: "#,##0",
    catAxisLabelFrequency: 6, valAxisMinVal: 0,
  });
  stat(s, 9.5, 1.6, 3.2, "Rs 31,002 Cr", "all-time high SIP inflow, Dec 2025");
  stat(s, 9.5, 3.25, 3.2, "26.12 Cr", "investor folios, double Jan 2022");
  stat(s, 9.5, 4.9, 3.2, "9.35 Cr", "active SIP accounts, +10% YoY");

  // ---------- 6. EDA: AUM & categories ----------
  s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Insights" });
  s.addText("AUM is concentrated; liquid funds lead inflows", { placeholder: "title" });
  s.addChart(pres.charts.BAR, [{ name: "AUM", labels: D.aum.labels, values: D.aum.values }], {
    x: 0.6, y: 1.4, w: 6.1, h: 5.3, barDir: "bar", ...chartText, chartColors: [HEX.accent1], showValue: true,
    dataLabelPosition: "outEnd", dataLabelFormatCode: "0.0", showLegend: false, showTitle: true,
    title: "AUM by fund house, Dec 2025 (Rs lakh crore)", catAxisOrientation: "maxMin", barGapWidthPct: 40, valAxisHidden: true,
  });
  s.addChart(pres.charts.BAR, [{ name: "Net inflow", labels: D.cat.labels, values: D.cat.values }], {
    x: 7.0, y: 1.4, w: 5.7, h: 3.6, barDir: "bar", ...chartText, chartColors: [HEX.accent3], showValue: true,
    dataLabelPosition: "outEnd", dataLabelFormatCode: "0", showLegend: false, showTitle: true,
    title: "FY25 net inflows by category (Rs '000 Cr)", catAxisOrientation: "maxMin", barGapWidthPct: 40, valAxisHidden: true,
  });
  s.addText([
    { text: "Top 3 AMCs hold ~52%", options: { bold: true, color: HEX.dk2, breakLine: true } },
    { text: `SBI leads at Rs 12.5 lakh crore. Liquid funds took ${D.cat.liquid_share}% of FY25 inflows; Direct plans cost 0.57 pp less.`, options: { color: "333333" } },
  ], { x: 7.1, y: 5.15, w: 5.6, h: 1.4, fontSize: 14, margin: 0, valign: "top", isTextBox: true });

  // ---------- 7. performance: scorecard ----------
  s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Insights" });
  s.addText("Mid-cap funds dominate the risk-adjusted scorecard", { placeholder: "title" });
  s.addChart(pres.charts.BAR, [{ name: "Score", labels: D.score.labels, values: D.score.values }], {
    x: 0.6, y: 1.4, w: 7.6, h: 5.3, barDir: "bar", ...chartText, chartColors: [HEX.accent1], showValue: true,
    dataLabelPosition: "outEnd", dataLabelFormatCode: "0", showLegend: false, showTitle: true,
    title: "Top 8 equity funds, composite score (0-100)", catAxisOrientation: "maxMin", barGapWidthPct: 40,
    valAxisMinVal: 0, valAxisMaxVal: 100, valAxisHidden: true,
  });
  card(s, 8.6, 1.5, 4.1, 5.1, "score-method");
  s.addText("HOW THE SCORE WORKS", { x: 8.9, y: 1.7, w: 3.6, h: 0.35, fontSize: 12, bold: true, color: C.accent1, margin: 0, isTextBox: true, charSpacing: 1 });
  s.addText([
    { text: "30%  3-year return", options: { breakLine: true } },
    { text: "25%  Sharpe ratio", options: { breakLine: true } },
    { text: "20%  Alpha", options: { breakLine: true } },
    { text: "15%  Low expense ratio", options: { breakLine: true } },
    { text: "10%  Shallow drawdown", options: {} },
  ], { x: 8.9, y: 2.15, w: 3.6, h: 1.9, fontSize: 15, color: "191919", margin: 0, valign: "top", paraSpaceAfter: 4, isTextBox: true });
  s.addText(`Ranked within asset class, never liquid vs small cap. #1: Mirae Asset Large Cap, Sharpe ${D.score.sharpe[0]} and ${D.score.cagr[0]}% 3-year CAGR.`,
    { x: 8.9, y: 4.25, w: 3.6, h: 2.1, fontSize: 13, color: "333333", margin: 0, valign: "top", isTextBox: true });

  // ---------- 8. risk ----------
  s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Insights" });
  s.addText("Small caps carry the most tail risk", { placeholder: "title" });
  s.addChart(pres.charts.BAR, [
    { name: "VaR 95% (daily)", labels: D.var.labels, values: D.var.var.map(Math.abs) },
    { name: "CVaR 95% (daily)", labels: D.var.labels, values: D.var.cvar.map(Math.abs) },
  ], {
    x: 0.6, y: 1.4, w: 7.4, h: 5.3, barDir: "bar", ...chartText, chartColors: [HEX.accent4, HEX.accent6], showValue: true,
    dataLabelPosition: "outEnd", dataLabelFormatCode: "0.0\"%\"", showLegend: true, legendPos: "b", legendFontSize: 11,
    legendColor: GREY, showTitle: true, title: "Daily loss on a 1-in-20 bad day (%), riskiest equity funds",
    catAxisOrientation: "maxMin", barGapWidthPct: 50, valAxisHidden: true,
  });
  stat(s, 8.5, 1.6, 4.2, "Rs 2,700", "loss on Rs 1 lakh on a 1-in-20 day (SBI Small Cap)", C.accent6);
  s.addText([
    { text: "Data caveat", options: { bold: true, color: HEX.dk2, breakLine: true } },
    { text: "NAVs in the provided data were simulated independently of the indices, so NAV-based beta is about 0 (provided: 0.96). The pipeline detects and reports this; the dashboard can switch to the provided metrics.", options: { color: "333333" } },
  ], { x: 8.5, y: 3.45, w: 4.2, h: 3.0, fontSize: 13, margin: 0, valign: "top", isTextBox: true });

  // ---------- 9-10. dashboard ----------
  pres.addSection({ title: "Dashboard" });
  const shots = [["page1_industry_overview.png", "Industry Overview"], ["page2_fund_performance.png", "Fund Performance"],
                 ["page3_investor_analytics.png", "Investor Analytics"], ["page4_sip_market_trends.png", "SIP & Market Trends"]];
  for (let k = 0; k < 2; k++) {
    s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Dashboard" });
    s.addText(k === 0 ? "Dashboard: industry and fund performance" : "Dashboard: investors and market trends", { placeholder: "title" });
    for (let j = 0; j < 2; j++) {
      const [f, cap] = shots[k * 2 + j];
      const x = 0.6 + j * 6.15;
      s.addImage({ path: path.join(ROOT, "dashboard", f), x, y: 1.45, w: 5.95, h: 3.72,
        shadow: { type: "outer", color: "000000", opacity: 0.18, blur: 6, offset: 2, angle: 90 }, altText: `Dashboard page: ${cap}` });
      s.addText(`Page ${k * 2 + j + 1}: ${cap}`, { x, y: 5.3, w: 5.95, h: 0.4, fontSize: 14, bold: true, color: HEX.dk2, margin: 0, isTextBox: true });
    }
    s.addText(k === 0
      ? "Streamlit + Plotly over the SQLite database. Filters on every page; click a fund in the scorecard to drill through to its NAV vs benchmark."
      : "Investor filters by state, age and city tier. SIP inflow and NIFTY 50 sit on two aligned charts rather than a misleading dual axis.",
      { x: 0.6, y: 5.8, w: 12.1, h: 0.8, fontSize: 14, color: "333333", margin: 0, valign: "top", isTextBox: true });
  }

  // ---------- 11. findings & recommendations ----------
  pres.addSection({ title: "Close" });
  s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Close" });
  s.addText("Key findings and recommendations", { placeholder: "title" });
  const recs = [
    [fa.FaPercent, "Default to Direct plans", "0.57 pp lower cost on average compounds over 10+ years"],
    [fa.FaLayerGroup, "Rank within category", "The scorecard compares like with like, never liquid vs small cap"],
    [fa.FaExclamationTriangle, "Show tail risk beside returns", "Small caps top returns and the worst VaR"],
    [fa.FaMapMarkerAlt, "Grow 26-35 and B30", "26-35s are 41% of investors; B30 is only a third of value"],
    [fa.FaBell, "SIP retention alerts", "Continuity logic ready for real registrar data (35-day rule)"],
    [fa.FaSyncAlt, "Automate refresh", "Schedule run_pipeline.py every weekday evening"],
  ];
  for (let i = 0; i < recs.length; i++) {
    const [Ic, h, b] = recs[i];
    const col = i % 2, row = Math.floor(i / 2);
    await iconRow(s, 0.6 + col * 6.2, 1.55 + row * 1.6, 5.8, Ic, h, b, [C.accent1, C.accent3, C.accent6, C.accent5, C.accent4, C.accent2][i]);
  }

  // ---------- 12. thank you ----------
  s = pres.addSlide({ masterName: "DARK", sectionTitle: "Close" });
  s.addText("Thank you", { placeholder: "title" });
  s.addText("Questions and discussion", { placeholder: "body" });
  s.addText([
    { text: "Run it: ", options: { bold: true, color: HEX.accent2 } },
    { text: "pip install -r requirements.txt  →  python run_pipeline.py  →  streamlit run dashboard/app.py", options: { color: "FFFFFF", fontFace: "Courier New" } },
  ], { x: 0.8, y: 5.4, w: 11.7, h: 0.5, fontSize: 14, margin: 0, isTextBox: true });
  s.addText("Akula Guru Sai Harsha  |  github.com/HARSHA211969", { x: 0.8, y: 6.3, w: 11, h: 0.4, fontSize: 14, color: "C9D3E3", margin: 0, isTextBox: true });

  await pres.writeFile({ fileName: OUT });
  await applyTheme(OUT, THEME);
  console.log("Wrote", path.relative(ROOT, OUT));
})();
