const MAX_MB = 10;
const TYPES = ["pdf", "xlsx", "csv", "tsv"];
const $ = (id) => document.getElementById(id);

let worker;
let job = 0;
let csvUrl;

const plural = (n, word) => `${n} ${word}${n === 1 ? "" : "s"}`;
const extensionOf = (name) => name.split(".").pop().toLowerCase();

function status(text, kind = "") {
  $("status").textContent = text;
  $("status").className = kind;
  $("sheets").setAttribute("aria-busy", String(kind === "busy"));
  $("download").hidden = kind !== "";
  if (kind) $("status").scrollIntoView({ block: "nearest" });
}

function el(tag, text, className) {
  const node = document.createElement(tag);
  if (text !== undefined) node.textContent = text;
  if (className) node.className = className;
  return node;
}

function table(target, columns, rows, decorate = () => {}) {
  const head = el("tr");
  head.append(el("th", "#", "n"), ...columns.map((c) => el("th", c)));
  head.childNodes.forEach((th) => (th.scope = "col"));
  const thead = el("thead");
  thead.append(head);
  const tbody = el("tbody");
  rows.forEach((row, i) => {
    const tr = el("tr");
    tr.append(el("td", i + 1, "n"), ...row.map((value) => el("td", value)));
    decorate(tr, i);
    tbody.append(tr);
  });
  target.replaceChildren(thead, tbody);
}

function show(result, name) {
  const { raw, clean, removed } = result;
  const reasons = Object.entries(removed);
  let mark = 0;

  table($("raw"), raw.columns, raw.rows, (tr, i) => {
    if (!(i in removed)) return;
    tr.className = "removed";
    tr.style.setProperty("--i", mark++);
    [...tr.children].slice(1).forEach((td) => td.replaceChildren(el("s", td.textContent)));
    tr.children[1].append(el("span", removed[i], "note"));
  });

  const price = clean.columns.indexOf("price");
  table($("clean"), clean.columns, clean.rows, (tr, i) => {
    if (price >= 0 && clean.rows[i][price] === "") {
      const cell = tr.children[price + 1];
      cell.textContent = "check price";
      cell.className = "check";
    }
  });

  const parts = [`${plural(raw.rows.length, "row")} in, ${plural(clean.rows.length, "row")} out.`];
  parts.push(reasons.length ? `${plural(reasons.length, "duplicate")} removed.` : "No duplicates found.");
  if (result.unreadable_prices) {
    parts.push(`${plural(result.unreadable_prices, "price")} couldn’t be read and ${result.unreadable_prices === 1 ? "was" : "were"} left empty.`);
  }
  if (result.total > raw.rows.length) {
    parts.push(`This demo reads the first ${raw.rows.length} of ${result.total} rows; the full tool has no limit.`);
  }
  status(parts.join(" "));
  $("raw-name").textContent = name;

  URL.revokeObjectURL(csvUrl);
  csvUrl = URL.createObjectURL(new Blob(["\ufeff", result.csv], { type: "text/csv" }));
  $("download").href = csvUrl;
  $("clean-name").textContent = $("download").download = name.replace(/\.[^.]+$/, "") + "_clean.csv";
}

function run(name, bytes) {
  const id = ++job;
  worker ??= new Worker("worker.js", { type: "module" });
  worker.onmessage = ({ data }) => {
    if (data.id !== job) return;
    if (data.step) return status(data.step, "busy");
    if (data.result) {
      show(data.result, name);
      return reveal();
    }
    console.error(data.detail);
    status(
      data.error
        ? `${data.error}. Try a file with one table and a header row.`
        : `Couldn’t read ${name}. Check that it opens, has a header row and, for CSV files, is saved as UTF-8 with commas.`,
      "error",
    );
  };
  worker.onerror = () => {
    worker = undefined;
    status("The tool didn’t load. Check your connection and choose the file again.", "error");
  };
  status("Loading the tool. The first file takes a few seconds longer.", "busy");
  worker.postMessage({ id, extension: extensionOf(name), bytes }, [bytes]);
}

async function open(file) {
  if (!file) return;
  if (!TYPES.includes(extensionOf(file.name))) {
    return status("Choose a PDF, XLSX, CSV or TSV file.", "error");
  }
  if (file.size > MAX_MB * 1024 * 1024) {
    return status(`This demo accepts files up to ${MAX_MB} MB.`, "error");
  }
  run(file.name, await file.arrayBuffer());
}

async function csvSample() {
  job++;
  const response = await fetch("samples/supplier_list.json");
  show(await response.json(), "supplier_list.csv");
}

const reveal = () => $("result").scrollIntoView({ block: "start" });

$("file").addEventListener("change", (event) => {
  open(event.target.files[0]);
  event.target.value = "";
});
$("sample-csv").addEventListener("click", async () => {
  await csvSample();
  reveal();
});
$("sample-pdf").addEventListener("click", async () => {
  const response = await fetch("samples/supplier_list.pdf");
  run("supplier_list.pdf", await response.arrayBuffer());
});

let depth = 0;
const dragging = (on) => document.body.classList.toggle("dragging", on);
addEventListener("dragenter", () => dragging(++depth > 0));
addEventListener("dragleave", () => dragging(--depth > 0));
addEventListener("dragover", (event) => event.preventDefault());
addEventListener("drop", (event) => {
  event.preventDefault();
  depth = 0;
  dragging(false);
  open(event.dataTransfer.files[0]);
});

csvSample();
