
import { useEffect, useMemo, useState } from "react";
import {
  ResponsiveContainer,
  CartesianGrid,
  XAxis,
  YAxis,
  Tooltip,
  Legend,
  LineChart,
  Line,
  BarChart,
  Bar,
} from "recharts";
import { api } from "../api.js";

const formatNumber = (value, digits = 1) =>
  Number(value || 0).toLocaleString("en-IN", {
    maximumFractionDigits: digits,
  });

const monthName = (month) =>
  new Date(2020, month - 1, 1).toLocaleString("en-IN", {
    month: "short",
  });

function StatCard({ label, value, note }) {
  return (
    <div className="stat">
      <div className="k">{label}</div>
      <div className="v">{value}</div>
      <div className="n">{note}</div>
    </div>
  );
}

export default function AnalyticsPage() {
  const [summary, setSummary] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  async function loadAnalytics() {
    setLoading(true);
    setError("");

    try {
      const data = await api.warehouseSummary();
      setSummary(data);
    } catch (err) {
      setError(err.message || "Unable to load analytics data.");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadAnalytics();
  }, []);

  const daily = summary?.daily || [];
  const monthly = summary?.monthly || [];

  const stats = useMemo(() => {
    if (!daily.length) return null;

    const totalEnergy = daily.reduce(
      (sum, item) => sum + Number(item.total_daily_kwh || 0),
      0
    );

    const averageDaily =
      daily.reduce(
        (sum, item) => sum + Number(item.average_daily_kwh || 0),
        0
      ) / daily.length;

    const latest = daily[daily.length - 1];

    return {
      totalEnergy,
      averageDaily,
      households: latest?.household_count || 0,
      days: daily.length,
    };
  }, [daily]);

  const dailyChart = useMemo(
    () =>
      daily.map((item) => ({
        ...item,
        date: new Date(item.reading_date).toLocaleDateString("en-IN", {
          day: "2-digit",
          month: "short",
        }),
      })),
    [daily]
  );

  const monthlyChart = useMemo(
    () =>
      monthly.map((item) => ({
        ...item,
        month: `${monthName(item.usage_month)} ${item.usage_year}`,
      })),
    [monthly]
  );

  if (loading) {
    return (
      <section className="page">
        <div className="page-intro">
          <h2>Energy Analytics</h2>
          <p>Loading your energy warehouse data...</p>
        </div>
        <div className="card">Please wait while analytics are loaded.</div>
      </section>
    );
  }

  if (error) {
    return (
      <section className="page">
        <div className="page-intro">
          <h2>Energy Analytics</h2>
          <p>Explore energy consumption patterns and trends.</p>
        </div>
        <div className="card">
          <p>{error}</p>
          <button className="btn" onClick={loadAnalytics}>
            Retry
          </button>
        </div>
      </section>
    );
  }

  if (!stats) {
    return (
      <section className="page">
        <div className="page-intro">
          <h2>Energy Analytics</h2>
          <p>No warehouse analytics are available yet.</p>
        </div>
      </section>
    );
  }

  return (
    <section className="page">
      <div className="page-intro">
        <div>
          <h2>Energy Analytics</h2>
          <p>
            Understand household electricity consumption through
            historical energy data.
          </p>
        </div>
      </div>

      <div className="notice sim">
        <strong>Dataset information:</strong> These analytics use simulated
        historical Pune electricity data. They are not live smart-meter
        readings.
      </div>

      <div className="stats">
        <StatCard
          label="Total Energy"
          value={`${formatNumber(stats.totalEnergy)} kWh`}
          note="Across available daily records"
        />
        <StatCard
          label="Average Daily Usage"
          value={`${formatNumber(stats.averageDaily)} kWh`}
          note="Average per household"
        />
        <StatCard
          label="Households"
          value={formatNumber(stats.households, 0)}
          note="On the latest recorded day"
        />
        <StatCard
          label="Recorded Days"
          value={formatNumber(stats.days, 0)}
          note="Available daily records"
        />
      </div>

      <div className="card">
        <div className="page-intro">
          <div>
            <h3>Daily Energy Consumption</h3>
            <p>Total electricity consumed across households each day.</p>
          </div>
        </div>

        <div className="chart">
          <ResponsiveContainer width="100%" height="100%">
            <LineChart data={dailyChart}>
              <CartesianGrid strokeDasharray="3 3" stroke="#24324d" />
              <XAxis
                dataKey="date"
                stroke="#94a3b8"
                minTickGap={35}
              />
              <YAxis stroke="#94a3b8" />
              <Tooltip
                contentStyle={{
                  background: "#131c2e",
                  border: "1px solid #24324d",
                  borderRadius: 10,
                  color: "#f8fafc",
                }}
              />
              <Legend />
              <Line
                type="monotone"
                dataKey="total_daily_kwh"
                name="Total Usage (kWh)"
                stroke="#06b6d4"
                strokeWidth={2}
                dot={false}
              />
              <Line
                type="monotone"
                dataKey="average_daily_kwh"
                name="Average Usage (kWh)"
                stroke="#a78bfa"
                strokeWidth={2}
                dot={false}
              />
            </LineChart>
          </ResponsiveContainer>
        </div>
      </div>

      <div className="card">
        <div className="page-intro">
          <div>
            <h3>Monthly Energy Consumption</h3>
            <p>Compare total electricity usage month by month.</p>
          </div>
        </div>

        <div className="chart">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={monthlyChart}>
              <CartesianGrid strokeDasharray="3 3" stroke="#24324d" />
              <XAxis
                dataKey="month"
                stroke="#94a3b8"
                angle={-25}
                textAnchor="end"
                height={55}
                interval={0}
              />
              <YAxis stroke="#94a3b8" />
              <Tooltip
                contentStyle={{
                  background: "#131c2e",
                  border: "1px solid #24324d",
                  borderRadius: 10,
                  color: "#f8fafc",
                }}
              />
              <Legend />
              <Bar
                dataKey="total_kwh"
                name="Monthly Usage (kWh)"
                fill="#06b6d4"
                radius={[5, 5, 0, 0]}
              />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>
    </section>
  );
}
