/* 统计页：通过 Ajax 获取聚合数据并使用离线 ECharts 渲染。 */
(function () {
  "use strict";

  const categoryChart = echarts.init(document.getElementById("chartCategory"));
  const statusChart = echarts.init(document.getElementById("chartStatus"));
  const trendChart = echarts.init(document.getElementById("chartTrend"));
  const pieColors = ["#e39a2b", "#2f6fdb", "#39a578", "#d9534f", "#8b6fd6"];

  function baseGrid() {
    return { left: 12, right: 16, top: 24, bottom: 8, containLabel: true };
  }

  async function loadStats() {
    const months = document.getElementById("monthsSelect").value;
    try {
      const response = await window.apiRequest("/api/stats/?months=" + months);
      const data = response.data;

      document.getElementById("sumAnimal").textContent = data.summary.animal_total;
      document.getElementById("sumApplication").textContent = data.summary.application_total;
      document.getElementById("sumPending").textContent = data.summary.pending_total;
      const animalToday = data.summary.animal_today;
      const applicationToday = data.summary.application_today;
      document.getElementById("sumToday").textContent = animalToday + applicationToday;
      document.getElementById("sumTodayDetail").textContent =
        "动物 " + animalToday + " · 申请 " + applicationToday;

      categoryChart.setOption({
        color: ["#e39a2b"],
        tooltip: { trigger: "axis", axisPointer: { type: "shadow" } },
        grid: baseGrid(),
        xAxis: {
          type: "category",
          data: data.category.map(function (item) { return item.name; }),
          axisLabel: { color: "#5b6472", interval: 0 },
        },
        yAxis: {
          type: "value",
          minInterval: 1,
          axisLabel: { color: "#5b6472" },
          splitLine: { lineStyle: { color: "#edf1f6" } },
        },
        series: [{
          type: "bar",
          barMaxWidth: 38,
          itemStyle: { borderRadius: [5, 5, 0, 0] },
          data: data.category.map(function (item) { return item.value; }),
        }],
      }, true);

      statusChart.setOption({
        color: pieColors,
        tooltip: { trigger: "item", formatter: "{b}: {c} ({d}%)" },
        legend: { bottom: 0, textStyle: { color: "#5b6472" } },
        series: [{
          type: "pie",
          radius: ["42%", "68%"],
          center: ["50%", "45%"],
          avoidLabelOverlap: true,
          label: { formatter: "{b}\n{c}", color: "#404a59" },
          data: data.status,
        }],
      }, true);

      trendChart.setOption({
        color: ["#2f6fdb"],
        tooltip: { trigger: "axis" },
        grid: baseGrid(),
        xAxis: {
          type: "category",
          boundaryGap: false,
          data: data.trend.labels,
          axisLabel: { color: "#5b6472" },
        },
        yAxis: {
          type: "value",
          minInterval: 1,
          axisLabel: { color: "#5b6472" },
          splitLine: { lineStyle: { color: "#edf1f6" } },
        },
        series: [{
          name: "领养申请",
          type: "line",
          smooth: true,
          symbolSize: 7,
          areaStyle: { opacity: 0.12 },
          data: data.trend.values,
        }],
      }, true);
    } catch (error) {
      // 统一请求函数已显示错误提示
    }
  }

  document.getElementById("monthsSelect").addEventListener("change", loadStats);
  window.addEventListener("resize", function () {
    categoryChart.resize();
    statusChart.resize();
    trendChart.resize();
  });
  loadStats();
})();
