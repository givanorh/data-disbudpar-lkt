"use strict";

function element(tag, text, className) {
  const node = document.createElement(tag);
  if (text != null) node.textContent = text;
  if (className) node.className = className;
  return node;
}

function prepareLayout() {
  const title = document.querySelector("main h1");
  if (!title || title.closest(".portal-hero")) return;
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
      const link = element("a", heading.textContent.replace(/^[A-Z]\.\s*/, ""));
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
const palette = ["#17624a", "#d9a71e", "#547733", "#a0493c", "#ae7922", "#518c79"];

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

function trend(chart, values, maximum) {
  if (!maximum || values.every(value => value == null)) return;
  const ns = "http://www.w3.org/2000/svg";
  const svg = document.createElementNS(ns, "svg");
  svg.classList.add("trend-plot");
  svg.setAttribute("viewBox", "0 0 400 144");
  svg.setAttribute("aria-hidden", "true");
  const plot = (tag, attrs) => {
    const node = document.createElementNS(ns, tag);
    for (const [name, value] of Object.entries(attrs)) node.setAttribute(name, value);
    svg.append(node);
    return node;
  };
  for (const y of [20, 72, 124]) plot("path", { d: "M20 " + y + "H380", class: "gridline" });
  let previous;
  values.forEach((value, index) => {
    if (value == null) {
      previous = null;
      return;
    }
    const x = 20 + 360 * index / Math.max(1, values.length - 1);
    const y = 124 - 104 * value / maximum;
    if (previous) plot("path", { d: "M" + previous.join(" ") + "L" + x + " " + y, class: "trend-line", pathLength: 1 });
    plot("circle", { cx: x, cy: y, r: 4 });
    previous = [x, y];
  });
  chart.append(svg);
}

function periodLabels(chart, values) {
  const list = element("ul", null, "period-labels");
  values.forEach((value, index) => {
    const item = element("li", periods[index]);
    item.append(element("strong", value == null ? "Belum tersedia" : format.format(value)));
    list.append(item);
  });
  chart.append(list);
}

function renderChart(id, host, data) {
  const chart = element("div", null, "chart");
  const heading = text => chart.append(element("h4", text));
  const note = text => chart.append(element("p", text, "chart-note"));
  const indicator = key => data.iku.find(item => item.id === key);
  const marketing = data?.kinerja_bidang?.find(item => item.informasi_per_tw);
  if (document.body.dataset.format === "tahunan") {
    const table = host.querySelector("table");
    const columns = {
      "grafik-kunjungan-tahunan": 3, "grafik-kunjungan-destinasi": 3,
      "grafik-kunjungan": 1, "grafik-budaya-rincian": 1,
      "grafik-akip": 2, "grafik-anggaran": -1
    };
    if (!table || !(id in columns)) return;
    const rows = Array.from(table.tBodies[0].rows, row => {
      const cells = Array.from(row.cells);
      const display = cells.at(columns[id]).textContent.trim();
      const value = Number(display.replace(/\./g, "").replace(",", ".").replace("%", ""));
      return { label: row.querySelector("th")?.textContent || cells[0].textContent, display, value };
    });
    const maximum = Math.max(0, ...rows.map(row => Number.isFinite(row.value) ? row.value : 0));
    heading(table.caption.textContent);
    if (id === "grafik-kunjungan-tahunan") trend(chart, rows.map(row => Number.isFinite(row.value) ? row.value : null), maximum);
    for (const row of rows) bar(chart, row.label, row.value, maximum, row.display);
  } else switch (id) {
    case "grafik-kunjungan": {
      heading("Kunjungan dan pertumbuhan per triwulan");
      const rows = indicator("kunjungan").triwulan;
      const maximum = Math.max(...rows.map(item => item.kunjungan ?? 0));
      trend(chart, rows.map(item => item.kunjungan), maximum);
      for (const item of rows) {
        const count = item.kunjungan == null ? "Belum tersedia" : format.format(item.kunjungan) + " orang";
        const growth = item.pertumbuhan_pct;
        bar(chart, periods[item.tw - 1], null, maximum,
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
      trend(chart, values, Math.max(...values));
      periodLabels(chart, values);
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
      trend(chart, source.sanggar_dibina_kumulatif, target);
      periodLabels(chart, source.sanggar_dibina_kumulatif);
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
  if (document.body.dataset.format === "tahunan") {
    charts.forEach(host => renderChart(host.id, host, null));
    return;
  }
  const response = await fetch(document.body.dataset.sumberData);
  if (!response.ok) return;
  const data = await response.json();
  charts.forEach(host => {
    try { renderChart(host.id, host, data); }
    catch (error) { console.warn("Grafik belum tersedia", host.id, error.message); }
  });
}
const icons = {
  kunjungan_kumulatif: "🥾", akip: "📋", tenaga_terlatih: "🎓",
  informasi_pemasaran: "📣", opk: "🎭", cagar_budaya: "🕌",
  realisasi_anggaran: "💰", realisasi_anggaran_pct: "💰", lhe: "✅",
  "iku-kunjungan": "🥾", "iku-cagar-budaya": "🕌", "iku-opk": "🎭",
  "iku-akip": "📋", "bidang-destinasi": "🗺️", "bidang-pemasaran": "📣",
  "bidang-kebudayaan": "🪘", "bidang-sekretariat": "📁",
  anggaran: "💰", metodologi: "🔎", istilah: "📖", prestasi: "🏆"
};

function decorateReport() {
  const brand = document.querySelector("#kepala-situs p a");
  if (brand) {
    const emblem = element("img", null, "langkat-emblem");
    emblem.src = "/assets/img/lambang-langkat.png";
    emblem.alt = "Lambang Kabupaten Langkat";
    emblem.width = 36;
    emblem.height = 36;
    brand.prepend(emblem);
  }
  const targets = document.querySelectorAll("[data-metrik], article section[id] > h2, article section[id] > h3");
  for (const target of targets) {
    const icon = icons[target.dataset.metrik || target.parentElement.id];
    if (!icon) continue;
    const symbol = element("span", icon, "topic-icon");
    symbol.setAttribute("aria-hidden", "true");
    target.prepend(symbol);
  }
  const terms = {"Cagar Budaya":"🕌", "OPK":"🎭", "AKIP":"📋", "IKU":"🎯", "LAKIP":"📖", "LHE":"✅", "SAKIP":"📊", "HKI":"💡", "PK":"📝", "Renstra":"🧭", "Monev":"🔎", "TW":"🗓️"};
  for (const term of document.querySelectorAll("#istilah dt")) {
    const key = term.textContent.split(" (")[0].trim();
    if (!terms[key]) continue;
    const symbol = element("span", terms[key], "topic-icon");
    symbol.setAttribute("aria-hidden", "true");
    term.prepend(symbol);
  }

  for (const [id, file, captionText] of [
    ["iku-kunjungan", "wisatawan.svg", ""],
    ["iku-cagar-budaya", "masjid-azizi.jpg", "Masjid Azizi, Tanjung Pura"],
    ["bidang-pemasaran", "kerajinan-bukit-lawang.jpg", "Koleksi kerajinan Desa Perkebunan Bukit Lawang"],
    ["bidang-kebudayaan", "pembinaan-penari.jpg", "Pembinaan penari Langkat untuk Festival Melayu Serumpun 2025"]
  ]) {
    const section = document.getElementById(id);
    if (!section || (document.body.dataset.format === "tahunan" && file !== "wisatawan.svg")) continue;
    const panel = element("figure", null, "topic-art");
    const art = element("img");
    art.src = "/assets/img/" + file;
    art.alt = "";
    art.loading = "lazy";
    if (captionText) {
      panel.classList.add("topic-photo");
      panel.append(art, element("figcaption", captionText));
    } else {
      art.width = 640;
      art.height = 248;
      panel.append(art);
    }
    section.querySelector("h3").after(panel);
  }

  if (!("IntersectionObserver" in window) || matchMedia("(prefers-reduced-motion: reduce)").matches) return;
  const observer = new IntersectionObserver(entries => {
    for (const entry of entries) {
      if (!entry.isIntersecting) continue;
      entry.target.classList.add("in-view");
      observer.unobserve(entry.target);
    }
  }, { threshold: 0.08 });
  for (const panel of document.querySelectorAll("figure, [data-metrik], [data-tahun] > h3")) {
    observer.observe(panel);
  }
}

prepareLayout();
decorateReport();
loadCharts().catch(() => { /* Tabel HTML tersedia saat data gagal dimuat. */ });

const jungle = document.querySelector(".jungle");
if (jungle) {
  const notes = {
    people: "Wisatawan menyusuri jalur setapak di bawah kanopi hutan.",
    orang: "Orang utan bergelayut di dahan, di atas jalur trekking.",
    elephant: "Gajah berada di tepian sungai, di seberang jalur wisatawan."
  };
  const buttons = jungle.querySelectorAll("button[data-focus]");
  function focusScene(id) {
    jungle.dataset.selected = id;
    buttons.forEach(button => button.setAttribute("aria-pressed", String(button.dataset.focus === id)));
    document.getElementById("scene-note").textContent = notes[id] || "Pilih objek untuk melihatnya lebih dekat.";
  }
  for (const button of buttons) {
    const id = button.dataset.focus;
    const toggle = () => focusScene(jungle.dataset.selected === id ? "" : id);
    button.addEventListener("click", toggle);
    jungle.querySelector("#" + id).addEventListener("click", toggle);
  }
  jungle.addEventListener("keydown", event => { if (event.key === "Escape") focusScene(""); });
}
