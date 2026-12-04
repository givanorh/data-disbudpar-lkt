"use strict";

function element(tag, text, className) {
  const node = document.createElement(tag);
  if (text != null) node.textContent = text;
  if (className) node.className = className;
  return node;
}

function prepareLayout() {
  const title = document.querySelector("main h1");
  if (!title) return;
  let cover = title.closest("header");
  if (!cover) {
    cover = element("div");
    title.before(cover);
    cover.append(title);
  }
  cover.classList.add("cover");
  const art = element("div", null, "landscape");
  art.setAttribute("aria-hidden", "true");
  cover.append(art);

  const headings = document.querySelectorAll("article > section[id] > h2");
  if (headings.length) {
    const contents = element("details", null, "contents");
    const list = element("ol");
    for (const heading of headings) {
      const link = element("a", heading.textContent.replace(/^\d+\.\s*/, ""));
      link.href = "#" + heading.parentElement.id;
      const item = element("li");
      item.append(link);
      list.append(item);
    }
    contents.append(element("summary", "Daftar isi laporan"), list);
    cover.after(contents);
  }
  for (const table of document.querySelectorAll("table")) {
    const frame = element("div", null, "scroll-table");
    frame.tabIndex = 0;
    frame.setAttribute("role", "region");
    frame.setAttribute("aria-label", table.caption?.textContent || "Tabel data");
    table.before(frame);
    frame.append(table);
  }
}

const format = new Intl.NumberFormat("id-ID", { maximumFractionDigits: 2 });
const periods = ["TW I", "TW II", "TW III", "TW IV"];
const palette = ["#146b60", "#bb752d", "#487caa", "#73589d", "#a54f65", "#6e7830"];

function bar(chart, label, value, maximum, display, options = {}) {
  const row = element("div", null, options.attention ? "attention" : "");
  const line = element("div", null, "bar-label");
  line.append(element("span", label), element("b", display));
  row.append(line);
  if (Number.isFinite(value) && maximum > 0) {
    const track = element("div", null, "track");
    const fill = element("span", null, "fill");
    fill.style.width = Math.min(100, 100 * value / maximum) + "%";
    if (options.color) fill.style.background = options.color;
    track.append(fill);
    row.append(track);
  }
  chart.append(row);
}

function periodBars(chart, series, maximum) {
  series.forEach((value, i) => bar(chart, periods[i], value, maximum,
    value == null ? "Belum tersedia" : format.format(value)));
}

function renderChart(id, host, data) {
  const chart = element("div", null, "chart");
  const heading = text => chart.append(element("h4", text));
  const note = text => chart.append(element("p", text, "chart-note"));
  const indicator = key => data.iku.find(item => item.id === key);
  const marketing = data.kinerja_bidang.find(item => item.informasi_per_tw);
  switch (id) {
    case "grafik-kunjungan": {
      heading("Kunjungan dan pertumbuhan per triwulan");
      const rows = indicator("kunjungan").triwulan;
      const maximum = Math.max(...rows.map(item => item.kunjungan ?? 0));
      for (const item of rows) {
        const count = item.kunjungan == null ? "Belum tersedia" : format.format(item.kunjungan) + " orang";
        const growth = item.pertumbuhan_pct;
        bar(chart, periods[item.tw - 1], item.kunjungan, maximum,
          count + (growth == null ? "" : " · " + format.format(growth) + "%"), { attention: growth < 0 });
      }
      break;
    }
    case "grafik-cagar-budaya": {
      heading("Penetapan cagar budaya");
      const source = indicator("cagar_budaya");
      const latest = source.triwulan.filter(item => item.objek_kumulatif != null).at(-1);
      if (!latest) return;
      bar(chart, periods[latest.tw - 1], latest.objek_kumulatif, source.target_objek,
        format.format(latest.objek_kumulatif) + " dari " + format.format(source.target_objek) + " objek");
      break;
    }
    case "grafik-opk": {
      heading("Objek Pemajuan Kebudayaan yang dilestarikan");
      const values = indicator("opk").triwulan.map(item => item.objek_kumulatif);
      periodBars(chart, values, Math.max(...values));
      break;
    }
    case "grafik-akip": {
      heading("Nilai komponen terhadap bobot AKIP");
      for (const item of indicator("akip").komponen) {
        const value = item[host.dataset.sumbuY];
        bar(chart, item.komponen, value, item.bobot, format.format(value) + " / " + format.format(item.bobot));
      }
      break;
    }
    case "grafik-informasi": {
      heading("Publikasi informasi pariwisata");
      const values = marketing.informasi_per_tw;
      periodBars(chart, values, marketing.target_informasi);
      bar(chart, "Kumulatif terhadap target tahunan", values.reduce((a,b) => a + (b ?? 0), 0),
        marketing.target_informasi, values.reduce((a,b) => a + (b ?? 0), 0) + " / " + marketing.target_informasi);
      break;
    }
    case "grafik-sanggar": {
      heading("Sanggar yang dibina sejak awal tahun");
      const source = data.kinerja_bidang.find(item => item.sanggar_dibina_kumulatif);
      const target = Number(host.dataset.target);
      note("Target tahunan " + format.format(target) + " sanggar");
      periodBars(chart, source.sanggar_dibina_kumulatif, target);
      break;
    }
    case "grafik-anggaran": {
      heading("Realisasi terhadap pagu per program");
      const pct = item => item.pagu ? 100 * item.realisasi / item.pagu : null;
      const maximum = Math.max(100, ...data.anggaran.program.map(item => pct(item) ?? 0));
      for (const item of data.anggaran.program) {
        const value = pct(item);
        bar(chart, item.program, value, maximum, value == null ? "Tanpa pagu" : format.format(value) + "%",
          { attention: value > 100 });
      }
      break;
    }
    case "tabel-ekraf-subsektor": {
      heading("Pelaku ekonomi kreatif menurut subsektor");
      const items = Object.entries(marketing.pelaku_ekraf_tervalidasi.per_subsektor);
      const total = items.reduce((sum, [, value]) => sum + value, 0);
      if (!total) return;
      const ring = element("div", null, "ring");
      let end = 0;
      const segments = items.map(([,value], index) => {
        const start = end;
        end += 100 * value / total;
        return palette[index % palette.length] + " " + start + "% " + end + "%";
      });
      ring.style.background = "conic-gradient(" + segments.join(",") + ")";
      chart.append(ring);
      items.forEach(([label,value], index) => bar(chart, label, value, total,
        format.format(value), { color: palette[index % palette.length] }));
      break;
    }
    default: return;
  }
  const frame = host.matches("table") ? host.parentElement : host.querySelector(".scroll-table");
  if (!frame) return;
  if (host.matches("table")) {
    const card = element("div", null, "chart-card");
    frame.before(card);
    card.append(frame);
  }
  const details = element("details", null, "table-only");
  frame.before(chart, details);
  details.append(element("summary", "Lihat tabel data"), frame);
}

async function loadCharts() {
  const charts = document.querySelectorAll("[data-grafik]");
  if (!charts.length) return;
  const response = await fetch(document.body.dataset.sumberData);
  if (!response.ok) return;
  const data = await response.json();
  charts.forEach(host => {
    try { renderChart(host.id, host, data); }
    catch (error) { console.warn("Grafik belum tersedia", host.id, error.message); }
  });
}
prepareLayout();
loadCharts().catch(() => { /* Tabel HTML tersedia saat data gagal dimuat. */ });
