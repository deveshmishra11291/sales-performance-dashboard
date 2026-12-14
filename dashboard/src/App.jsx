import { useEffect, useMemo, useState } from "react";
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  ResponsiveContainer,
  LineChart,
  Line,
  CartesianGrid,
} from "recharts";

function formatCurrency(val) {
  return `$${Math.round(val).toLocaleString()}`;
}

export default function App() {
  const [data, setData] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const params = new URLSearchParams(window.location.search);
  const [region, setRegion] = useState(params.get("region") || "All");
  const [category, setCategory] = useState(params.get("category") || "All");
  const [year, setYear] = useState(params.get("year") || "All");

  useEffect(() => {
    fetch("/sales_data.json")
      .then((res) => {
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        return res.json();
      })
      .then((rows) => {
        setData(rows);
        setLoading(false);
      })
      .catch((err) => {
        setError(`Failed to load sales dataset: ${err.message}`);
        setLoading(false);
      });
  }, []);

  const regions = useMemo(
    () => ["All", ...Array.from(new Set(data.map((d) => d.region))).sort()],
    [data]
  );
  const categories = useMemo(
    () => ["All", ...Array.from(new Set(data.map((d) => d.category))).sort()],
    [data]
  );
  const years = useMemo(
    () => ["All", ...Array.from(new Set(data.map((d) => d.year_month.slice(0, 4)))).sort()],
    [data]
  );

  const filtered = useMemo(() => {
    return data.filter((d) => {
      if (region !== "All" && d.region !== region) return false;
      if (category !== "All" && d.category !== category) return false;
      if (year !== "All" && !d.year_month.startsWith(year)) return false;
      return true;
    });
  }, [data, region, category, year]);

  const kpis = useMemo(() => {
    const totalSales = filtered.reduce((acc, d) => acc + d.sales, 0);
    const uniqueOrders = new Set(filtered.map((d) => d.order_id)).size;
    const aov = uniqueOrders ? totalSales / uniqueOrders : 0;

    const byRegion = {};
    const byCat = {};
    filtered.forEach((d) => {
      byRegion[d.region] = (byRegion[d.region] || 0) + d.sales;
      byCat[d.category] = (byCat[d.category] || 0) + d.sales;
    });

    const topRegionEntry = Object.entries(byRegion).sort((a, b) => b[1] - a[1])[0];
    const topCategoryEntry = Object.entries(byCat).sort((a, b) => b[1] - a[1])[0];

    return {
      totalSales,
      uniqueOrders,
      aov,
      topRegion: topRegionEntry?.[0] || "-",
      topRegionShare:
        topRegionEntry && totalSales ? ((topRegionEntry[1] / totalSales) * 100).toFixed(1) : "0.0",
      topCategory: topCategoryEntry?.[0] || "-",
      topCategoryShare:
        topCategoryEntry && totalSales ? ((topCategoryEntry[1] / totalSales) * 100).toFixed(1) : "0.0",
    };
  }, [filtered]);

  const monthlyTrend = useMemo(() => {
    const map = {};
    filtered.forEach((d) => {
      map[d.year_month] = (map[d.year_month] || 0) + d.sales;
    });
    return Object.entries(map)
      .sort(([a], [b]) => a.localeCompare(b))
      .map(([month, sales]) => ({ month, sales: Math.round(sales) }));
  }, [filtered]);

  const topProducts = useMemo(() => {
    const map = {};
    filtered.forEach((d) => {
      map[d.product_name] = (map[d.product_name] || 0) + d.sales;
    });
    return Object.entries(map)
      .sort((a, b) => b[1] - a[1])
      .slice(0, 10)
      .map(([fullName, sales]) => ({
        name: fullName.length > 26 ? fullName.slice(0, 26) + "..." : fullName,
        fullName,
        sales: Math.round(sales),
      }));
  }, [filtered]);

  const salesByRegion = useMemo(() => {
    const map = {};
    filtered.forEach((d) => {
      map[d.region] = (map[d.region] || 0) + d.sales;
    });
    return Object.entries(map)
      .sort((a, b) => b[1] - a[1])
      .map(([name, sales]) => ({ name, sales: Math.round(sales) }));
  }, [filtered]);

  const salesByCategory = useMemo(() => {
    const map = {};
    filtered.forEach((d) => {
      map[d.category] = (map[d.category] || 0) + d.sales;
    });
    return Object.entries(map)
      .sort((a, b) => b[1] - a[1])
      .map(([name, sales]) => ({ name, sales: Math.round(sales) }));
  }, [filtered]);

  const resetFilters = () => {
    setRegion("All");
    setCategory("All");
    setYear("All");
  };

  if (loading) {
    return <div className="dashboard-shell">Loading sales analytics...</div>;
  }

  if (error) {
    return <div className="dashboard-shell">{error}</div>;
  }

  return (
    <div className="dashboard-shell">
      <header className="dashboard-header">
        <div>
          <h1 className="dashboard-title">Sales Performance Dashboard</h1>
          <p className="dashboard-subtitle">
            End-to-end retail revenue analytics across {filtered.length.toLocaleString()} cleaned line items
          </p>
        </div>
      </header>

      {/* 3 Interactive Slicers */}
      <div className="slicer-bar">
        <label className="slicer-field">
          Region
          <select
            aria-label="Region"
            className="slicer-select"
            value={region}
            onChange={(e) => setRegion(e.target.value)}
          >
            {regions.map((r) => (
              <option key={r} value={r}>
                {r}
              </option>
            ))}
          </select>
        </label>

        <label className="slicer-field">
          Category
          <select
            aria-label="Category"
            className="slicer-select"
            value={category}
            onChange={(e) => setCategory(e.target.value)}
          >
            {categories.map((c) => (
              <option key={c} value={c}>
                {c}
              </option>
            ))}
          </select>
        </label>

        <label className="slicer-field">
          Year
          <select
            aria-label="Year"
            className="slicer-select"
            value={year}
            onChange={(e) => setYear(e.target.value)}
          >
            {years.map((y) => (
              <option key={y} value={y}>
                {y}
              </option>
            ))}
          </select>
        </label>

        <button type="button" className="reset-btn" onClick={resetFilters}>
          Reset Filters
        </button>
      </div>

      {/* 5 KPI Cards */}
      <section className="kpi-grid">
        <KpiCard label="Total Sales" value={formatCurrency(kpis.totalSales)} sub="Valid revenue (sales > 0)" />
        <KpiCard label="Total Orders" value={kpis.uniqueOrders.toLocaleString()} sub="Distinct order IDs" />
        <KpiCard
          label="Avg Order Value"
          value={`$${kpis.aov.toLocaleString(undefined, {
            minimumFractionDigits: 2,
            maximumFractionDigits: 2,
          })}`}
          sub="Total Sales / Orders"
        />
        <KpiCard label="Top Region" value={kpis.topRegion} sub={`${kpis.topRegionShare}% of filtered sales`} />
        <KpiCard label="Top Category" value={kpis.topCategory} sub={`${kpis.topCategoryShare}% of filtered sales`} />
      </section>

      {/* 4 Charts */}
      <section className="charts-grid">
        <div className="chart-card">
          <h3 className="chart-title">Monthly Sales Trend</h3>
          <ResponsiveContainer width="100%" height={300}>
            <LineChart data={monthlyTrend}>
              <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
              <XAxis dataKey="month" tick={{ fontSize: 11 }} />
              <YAxis tickFormatter={(v) => `$${Math.round(v / 1000)}k`} tick={{ fontSize: 11 }} />
              <Tooltip formatter={(value) => [formatCurrency(value), "Sales"]} />
              <Line
                type="monotone"
                dataKey="sales"
                stroke="#2563eb"
                strokeWidth={2.2}
                dot={{ r: 2 }}
                isAnimationActive={false}
              />
            </LineChart>
          </ResponsiveContainer>
        </div>

        <div className="chart-card">
          <h3 className="chart-title">Top 10 Products by Sales</h3>
          <ResponsiveContainer width="100%" height={300}>
            <BarChart data={topProducts} layout="vertical" margin={{ left: 20, right: 16 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
              <XAxis type="number" tickFormatter={(v) => `$${Math.round(v / 1000)}k`} tick={{ fontSize: 11 }} />
              <YAxis type="category" dataKey="name" width={160} tick={{ fontSize: 11 }} />
              <Tooltip
                formatter={(value) => [formatCurrency(value), "Sales"]}
                labelFormatter={(_, payload) => payload?.[0]?.payload?.fullName || ""}
              />
              <Bar dataKey="sales" fill="#10b981" radius={[0, 4, 4, 0]} isAnimationActive={false} />
            </BarChart>
          </ResponsiveContainer>
        </div>

        <div className="chart-card">
          <h3 className="chart-title">Sales by Region</h3>
          <ResponsiveContainer width="100%" height={260}>
            <BarChart data={salesByRegion}>
              <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
              <XAxis dataKey="name" tick={{ fontSize: 12 }} />
              <YAxis tickFormatter={(v) => `$${Math.round(v / 1000)}k`} tick={{ fontSize: 11 }} />
              <Tooltip formatter={(value) => [formatCurrency(value), "Sales"]} />
              <Bar dataKey="sales" fill="#3b82f6" radius={[4, 4, 0, 0]} isAnimationActive={false} />
            </BarChart>
          </ResponsiveContainer>
        </div>

        <div className="chart-card">
          <h3 className="chart-title">Sales by Category</h3>
          <ResponsiveContainer width="100%" height={260}>
            <BarChart data={salesByCategory}>
              <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
              <XAxis dataKey="name" tick={{ fontSize: 12 }} />
              <YAxis tickFormatter={(v) => `$${Math.round(v / 1000)}k`} tick={{ fontSize: 11 }} />
              <Tooltip formatter={(value) => [formatCurrency(value), "Sales"]} />
              <Bar dataKey="sales" fill="#6366f1" radius={[4, 4, 0, 0]} isAnimationActive={false} />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </section>
    </div>
  );
}

function KpiCard({ label, value, sub }) {
  return (
    <div className="kpi-card">
      <div className="kpi-label">{label}</div>
      <div className="kpi-value">{value}</div>
      <div className="kpi-sub">{sub}</div>
    </div>
  );
}
