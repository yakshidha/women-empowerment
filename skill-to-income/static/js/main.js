document.addEventListener("DOMContentLoaded", () => {
  // Mobile Navigation Drawer
  const mobileBtn = document.getElementById("mobileNavToggle");
  const navLinks = document.getElementById("primaryNavLinks");
  if (mobileBtn && navLinks) {
    mobileBtn.addEventListener("click", () => {
      navLinks.classList.toggle("open");
    });
  }

  // Star Rating Picker
  const starContainer = document.getElementById("starPicker");
  const ratingInput = document.getElementById("ratingInput");
  if (starContainer && ratingInput) {
    const stars = starContainer.querySelectorAll(".star");
    const paintStars = (val) => {
      stars.forEach((s) => {
        const v = Number(s.dataset.value);
        s.classList.toggle("active", v <= val);
      });
    };
    paintStars(Number(ratingInput.value || 5));
    stars.forEach((s) => {
      s.addEventListener("click", () => {
        const val = Number(s.dataset.value);
        ratingInput.value = val;
        paintStars(val);
      });
    });
  }

  // Pricing Calculator Live Setup
  const calcForm = document.getElementById("pricingCalcForm");
  if (calcForm) {
    calcForm.addEventListener("input", runPriceCalculator);
    calcForm.addEventListener("submit", (e) => {
      e.preventDefault();
      runPriceCalculator();
    });
    runPriceCalculator();
  }

  // Income Tracker Canvas Charts
  const chartPayloadEl = document.getElementById("incomeChartData");
  if (chartPayloadEl) {
    try {
      const data = JSON.parse(chartPayloadEl.textContent);
      drawBarChart("monthlyIncomeChart", data);
      drawDonutChart("categoryIncomeChart", data);
    } catch (err) {
      console.error("Chart render error:", err);
    }
  }
});

function togglePassword(inputId, btn) {
  const input = document.getElementById(inputId);
  if (!input) return;
  const showLabel = btn.dataset.show || "Show";
  const hideLabel = btn.dataset.hide || "Hide";
  if (input.type === "password") {
    input.type = "text";
    btn.textContent = hideLabel;
  } else {
    input.type = "password";
    btn.textContent = showLabel;
  }
}

function fillDemoAccount(identifier, password) {
  const idInput = document.getElementById("loginIdentifier");
  const pwInput = document.getElementById("loginPassword");
  if (idInput && pwInput) {
    idInput.value = identifier;
    pwInput.value = password;
  }
}

function openModal(id) {
  const el = document.getElementById(id);
  if (el) el.classList.add("open");
}

function closeModal(id) {
  const el = document.getElementById(id);
  if (el) el.classList.remove("open");
}

function openInquiryModal(entrepreneurId, entrepreneurName) {
  const idField = document.getElementById("inquiryEntrepreneurId");
  const nameField = document.getElementById("inquiryEntrepreneurName");
  if (idField) idField.value = entrepreneurId;
  if (nameField) nameField.textContent = entrepreneurName;
  openModal("inquiryModal");
}

function openLessonModal(btn) {
  const title = btn.dataset.title || "";
  const category = btn.dataset.category || "";
  const lang = btn.dataset.lang || "";
  const duration = btn.dataset.duration || "";
  const summary = btn.dataset.summary || "";
  const steps = (btn.dataset.steps || "").split("|").filter(Boolean);
  const videoUrl = btn.dataset.video || "";

  document.getElementById("lessonModalTitle").textContent = title;
  document.getElementById("lessonModalMeta").textContent = `${category} • ${lang} • ${duration}`;
  document.getElementById("lessonModalSummary").textContent = summary;

  const list = document.getElementById("lessonModalSteps");
  list.innerHTML = "";
  steps.forEach((step) => {
    const li = document.createElement("li");
    li.textContent = step;
    li.style.marginBottom = "8px";
    list.appendChild(li);
  });

  const videoLink = document.getElementById("lessonModalVideo");
  if (videoUrl) {
    videoLink.href = videoUrl;
    videoLink.style.display = "inline-flex";
  } else {
    videoLink.style.display = "none";
  }
  openModal("lessonModal");
}

function runPriceCalculator() {
  const mat = parseFloat(document.getElementById("calcMaterial")?.value || 0);
  const lab = parseFloat(document.getElementById("calcLabor")?.value || 0);
  const oth = parseFloat(document.getElementById("calcOther")?.value || 0);
  const marginPct = parseFloat(document.getElementById("calcMargin")?.value || 0);

  const totalCost = Math.max(0, mat) + Math.max(0, lab) + Math.max(0, oth);
  const profit = totalCost * (Math.max(0, marginPct) / 100);
  const suggestedPrice = Math.round(totalCost + profit);

  const outCost = document.getElementById("outTotalCost");
  const outProfit = document.getElementById("outProfitUnit");
  const outSuggested = document.getElementById("outSuggestedPrice");
  if (outCost) outCost.textContent = `₹${totalCost.toFixed(2)}`;
  if (outProfit) outProfit.textContent = `₹${profit.toFixed(2)}`;
  if (outSuggested) outSuggested.textContent = `₹${suggestedPrice.toLocaleString("en-IN")}`;
}

function drawBarChart(canvasId, data) {
  const canvas = document.getElementById(canvasId);
  if (!canvas || !canvas.getContext) return;
  const ctx = canvas.getContext("2d");
  const W = canvas.width;
  const H = canvas.height;
  ctx.clearRect(0, 0, W, H);

  const labels = data.months || [];
  const incomes = data.incomes || [];
  const expenses = data.expenses || [];
  const maxVal = Math.max(100, ...incomes, ...expenses);

  const padL = 56, padR = 20, padT = 26, padB = 40;
  const plotW = W - padL - padR;
  const plotH = H - padT - padB;

  ctx.strokeStyle = "#e9d5ff";
  ctx.lineWidth = 1;
  ctx.font = "11px Segoe UI, sans-serif";
  ctx.fillStyle = "#52526c";

  for (let i = 0; i <= 4; i++) {
    const y = padT + (plotH * i) / 4;
    ctx.beginPath();
    ctx.moveTo(padL, y);
    ctx.lineTo(W - padR, y);
    ctx.stroke();
    const val = Math.round(maxVal - (maxVal * i) / 4);
    ctx.fillText(`₹${val}`, 6, y + 4);
  }

  const count = Math.max(1, labels.length);
  const groupW = plotW / count;
  const barW = Math.min(26, groupW * 0.28);

  labels.forEach((lbl, idx) => {
    const cx = padL + groupW * idx + groupW / 2;
    const incH = (incomes[idx] / maxVal) * plotH;
    const expH = (expenses[idx] / maxVal) * plotH;

    // Income bar (purple-pink)
    ctx.fillStyle = "#9333ea";
    ctx.fillRect(cx - barW - 3, padT + plotH - incH, barW, incH);

    // Expense bar (sky blue)
    ctx.fillStyle = "#38bdf8";
    ctx.fillRect(cx + 3, padT + plotH - expH, barW, expH);

    ctx.fillStyle = "#3b0764";
    ctx.textAlign = "center";
    ctx.fillText(lbl, cx, H - 14);
  });
}

function drawDonutChart(canvasId, data) {
  const canvas = document.getElementById(canvasId);
  if (!canvas || !canvas.getContext) return;
  const ctx = canvas.getContext("2d");
  const W = canvas.width;
  const H = canvas.height;
  ctx.clearRect(0, 0, W, H);

  const cats = data.categories || [];
  const vals = data.category_values || [];
  const total = vals.reduce((a, b) => a + b, 0);
  const palette = ["#ec4899", "#7c3aed", "#38bdf8", "#a855f7", "#0284c7", "#f472b6"];

  const cx = 115, cy = H / 2, r = 74;
  let start = -Math.PI / 2;

  if (total <= 0) {
    ctx.fillStyle = "#ede9fe";
    ctx.beginPath();
    ctx.arc(cx, cy, r, 0, Math.PI * 2);
    ctx.fill();
  } else {
    vals.forEach((val, idx) => {
      const slice = (val / total) * Math.PI * 2;
      ctx.fillStyle = palette[idx % palette.length];
      ctx.beginPath();
      ctx.moveTo(cx, cy);
      ctx.arc(cx, cy, r, start, start + slice);
      ctx.closePath();
      ctx.fill();
      start += slice;
    });
  }

  // Inner white hole
  ctx.fillStyle = "#ffffff";
  ctx.beginPath();
  ctx.arc(cx, cy, 40, 0, Math.PI * 2);
  ctx.fill();

  // Legend
  ctx.font = "12px Segoe UI, sans-serif";
  ctx.textAlign = "left";
  cats.slice(0, 5).forEach((cat, idx) => {
    const ly = 36 + idx * 32;
    ctx.fillStyle = palette[idx % palette.length];
    ctx.fillRect(215, ly - 10, 12, 12);
    ctx.fillStyle = "#1e1b4b";
    ctx.fillText(`${cat.slice(0, 18)} (₹${Math.round(vals[idx] || 0)})`, 234, ly);
  });
}
