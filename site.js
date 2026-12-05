const examples = {
  fit: {
    title: "指数衰减拟合",
    type: "非线性拟合",
    prompt: "帮我用指数衰减模型拟合这组数据，画出原始散点和拟合曲线。",
    description: "模拟响应随时间下降，散点分布在指数拟合曲线两侧。",
    legend: [["观测值", "legend-dot"], ["拟合曲线", "legend-line"]],
    xAxis: "时间 (s)",
    yAxis: "响应 (a.u.)",
    xTicks: [0, 2, 4, 6, 8, 10],
    yTicks: [0, 20, 40, 60, 80, 100],
    points: [[0, 97], [.6, 76], [1.2, 66], [2, 53], [2.8, 42], [3.6, 33], [4.5, 29], [5.4, 22], [6.3, 21], [7.2, 18], [8, 13], [9, 15], [10, 11]],
    lines: [Array.from({ length: 81 }, (_, index) => {
      const time = index / 8;
      return [time, 86 * Math.exp(-.32 * time) + 10];
    })]
  },
  line: {
    title: "两组样本的时间序列",
    type: "XY 折线图",
    prompt: "把 A 和 B 两组数据画在一张图上，横轴用时间，图例写清是哪一组。",
    description: "两组模拟样本的响应随时间上升，A 组末端响应高于 B 组。",
    legend: [["样本 A", "legend-line"], ["样本 B", "legend-line legend-alt"]],
    xAxis: "时间 (min)",
    yAxis: "响应 (a.u.)",
    xTicks: [0, 5, 10, 15, 20, 25],
    yTicks: [0, 20, 40, 60, 80],
    lines: [
      [[0, 12], [5, 29], [10, 39], [15, 57], [20, 62], [25, 74]],
      [[0, 10], [5, 17], [10, 28], [15, 32], [20, 44], [25, 50]]
    ]
  },
  bar: {
    title: "各条件下的样本响应",
    type: "分组柱形图",
    prompt: "按实验条件比较 A、B 两组的平均响应，用并排的柱子画出来。",
    description: "三个模拟条件下的响应对比。A 组在条件一和条件三较高，B 组在条件二较高。",
    legend: [["样本 A", "legend-box"], ["样本 B", "legend-box legend-alt"]],
    xAxis: "实验条件",
    yAxis: "平均响应 (a.u.)",
    xTicks: ["条件一", "条件二", "条件三"],
    yTicks: [0, 20, 40, 60, 80],
    bars: [[36, 27], [51, 58], [71, 44]]
  }
};

const englishExamples = {
  fit: {
    title: "Exponential decay fit",
    type: "Nonlinear fit",
    prompt: "Fit an exponential decay curve to these measurements and plot it alongside the data points.",
    description: "The simulated response drops over time. The dots sit on either side of the fitted curve.",
    legend: [["Observations", "legend-dot"], ["Fitted curve", "legend-line"]],
    xAxis: "Time (s)",
    yAxis: "Response (a.u.)"
  },
  line: {
    title: "Time series for two samples",
    type: "XY line plot",
    prompt: "Can you plot samples A and B on the same time axis and label both lines?",
    description: "The responses of two simulated samples rise over time. Sample A finishes above sample B.",
    legend: [["Sample A", "legend-line"], ["Sample B", "legend-line legend-alt"]],
    xAxis: "Time (min)",
    yAxis: "Response (a.u.)"
  },
  bar: {
    title: "Sample response by condition",
    type: "Grouped columns",
    prompt: "Use side-by-side columns to compare the mean response of samples A and B under each condition.",
    description: "Sample A has the higher response in conditions 1 and 3. Sample B has the higher response in condition 2.",
    legend: [["Sample A", "legend-box"], ["Sample B", "legend-box legend-alt"]],
    xAxis: "Experimental condition",
    yAxis: "Mean response (a.u.)",
    xTicks: ["Condition 1", "Condition 2", "Condition 3"]
  }
};

const isEnglish = document.documentElement.lang === "en";
const localizedExamples = isEnglish
  ? Object.fromEntries(Object.entries(examples).map(([name, example]) => [
      name, { ...example, ...englishExamples[name] }
    ]))
  : examples;
const copyMessages = isEnglish
  ? {
      copied: "Copied",
      success: "Copied to clipboard",
      manual: "Selected",
      failure: "Text selected. Copy it with your usual keyboard shortcut."
    }
  : {
      copied: "已复制",
      success: "已复制到剪贴板",
      manual: "已选中",
      failure: "已选中文字，可以用快捷键复制。"
    };

const chart = document.getElementById("chart");
const chartContext = chart.getContext("2d");
const chartStyle = getComputedStyle(chart);
const lineColors = ["--chart-primary", "--chart-secondary"].map(property =>
  chartStyle.getPropertyValue(property).trim()
);
const pointColor = chartStyle.getPropertyValue("--chart-point").trim();
const chartFont = 'system-ui, "PingFang SC", "Microsoft YaHei", sans-serif';
let currentExample = localizedExamples.fit;

function drawChart() {
  const { width, height } = chart.getBoundingClientRect();
  if (!width || !height || !chartContext) return;

  const example = currentExample;
  const scale = window.devicePixelRatio || 1;
  chart.width = Math.round(width * scale);
  chart.height = Math.round(height * scale);

  const ctx = chartContext;
  ctx.scale(scale, scale);
  const xStart = 53;
  const xEnd = width - 18;
  const yStart = 13;
  const yEnd = height - 38;
  const xMax = example.bars ? example.xTicks.length : example.xTicks.at(-1);
  const yMax = example.yTicks.at(-1);
  const x = value => xStart + (xEnd - xStart) * value / xMax;
  const y = value => yEnd - (yEnd - yStart) * value / yMax;

  ctx.font = "11px " + chartFont;
  ctx.textBaseline = "middle";
  ctx.textAlign = "right";
  ctx.fillStyle = "#515e72";
  ctx.strokeStyle = "#e8ecf3";

  for (const tick of example.yTicks) {
    ctx.beginPath();
    ctx.moveTo(xStart, y(tick));
    ctx.lineTo(xEnd, y(tick));
    ctx.stroke();
    ctx.fillText(tick, xStart - 9, y(tick));
  }

  ctx.strokeStyle = "#9ca9bb";
  ctx.beginPath();
  ctx.moveTo(xStart, yStart);
  ctx.lineTo(xStart, yEnd);
  ctx.lineTo(xEnd, yEnd);
  ctx.stroke();

  ctx.textAlign = "center";
  example.xTicks.forEach((tick, index) => {
    ctx.fillText(tick, x(example.bars ? index + .5 : tick), yEnd + 13, (xEnd - xStart) / 3);
  });

  ctx.fillText(example.xAxis, (xStart + xEnd) / 2, height - 8);
  ctx.save();
  ctx.translate(10, (yStart + yEnd) / 2);
  ctx.rotate(-Math.PI / 2);
  ctx.fillText(example.yAxis, 0, 0);
  ctx.restore();

  if (example.bars) {
    const barWidth = Math.min(34, (xEnd - xStart) / 9);
    example.bars.forEach((group, index) => {
      group.forEach((value, series) => {
        ctx.fillStyle = lineColors[series];
        const offset = series === 0 ? -barWidth - 2 : 2;
        ctx.fillRect(x(index + .5) + offset, y(value), barWidth, yEnd - y(value));
      });
    });
    return;
  }

  example.lines.forEach((points, series) => {
    ctx.strokeStyle = lineColors[series];
    ctx.lineWidth = 2.7;
    ctx.lineJoin = "round";
    ctx.setLineDash(series === 0 ? [] : [5, 3]);
    ctx.beginPath();
    points.forEach(([time, value], index) => {
      if (index === 0) ctx.moveTo(x(time), y(value));
      else ctx.lineTo(x(time), y(value));
    });
    ctx.stroke();
    if (example.points) {
      ctx.lineTo(xEnd, yEnd);
      ctx.lineTo(xStart, yEnd);
      ctx.closePath();
      const shade = ctx.createLinearGradient(0, yStart, 0, yEnd);
      shade.addColorStop(0, "#2876e02b");
      shade.addColorStop(1, "#2876e005");
      ctx.fillStyle = shade;
      ctx.fill();
    }
  });
  ctx.setLineDash([]);

  for (const [time, value] of example.points ?? []) {
    ctx.fillStyle = pointColor;
    ctx.strokeStyle = "#fff";
    ctx.lineWidth = 1;
    ctx.beginPath();
    ctx.arc(x(time), y(value), 4, 0, 2 * Math.PI);
    ctx.fill();
    ctx.stroke();
  }
}

const exampleControls = document.querySelector(".demo-tabs");
const exampleButtons = exampleControls.querySelectorAll("[data-example]");
for (const button of exampleButtons) {
  button.addEventListener("click", () => {
    const exampleName = button.dataset.example;
    currentExample = localizedExamples[exampleName];
    exampleControls.dataset.active = exampleName;
    const { title, type, prompt, description, legend } = currentExample;
    for (const otherButton of exampleButtons) {
      otherButton.setAttribute("aria-pressed", String(otherButton === button));
    }
    document.getElementById("chart-title").textContent = title;
    document.getElementById("chart-type").textContent = type;
    document.getElementById("demo-prompt").textContent = prompt;
    chart.setAttribute("aria-label", description);
    const legendItems = legend.map(([label, className]) => {
      const item = document.createElement("span");
      const marker = document.createElement("i");
      marker.className = className;
      item.append(marker, label);
      return item;
    });
    document.getElementById("chart-legend").replaceChildren(...legendItems);
    drawChart();
  });
}

drawChart();
if ("ResizeObserver" in window) {
  const chartObserver = new ResizeObserver(drawChart);
  chartObserver.observe(chart);
} else {
  window.addEventListener("resize", drawChart);
}

const copyStatus = document.getElementById("copy-status");
const resetCopyLabels = new WeakMap();
for (const button of document.querySelectorAll("[data-copy]")) {
  const originalLabel = button.textContent;
  button.addEventListener("click", async () => {
    const source = document.getElementById(button.dataset.copy);
    clearTimeout(resetCopyLabels.get(button));
    try {
      await navigator.clipboard.writeText(source.textContent);
      button.textContent = copyMessages.copied;
      copyStatus.textContent = copyMessages.success;
    } catch {
      const selection = window.getSelection();
      if (selection) {
        const range = document.createRange();
        range.selectNodeContents(source);
        selection.removeAllRanges();
        selection.addRange(range);
        button.textContent = copyMessages.manual;
        copyStatus.textContent = copyMessages.failure;
      }
    }
    resetCopyLabels.set(button, setTimeout(() => {
      button.textContent = originalLabel;
      copyStatus.textContent = "";
    }, 1900));
  });
}
