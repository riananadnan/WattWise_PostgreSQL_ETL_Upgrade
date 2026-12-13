// WattWise: minimal React example of the three screens' API calls.
// It calls the Node backend (examples/node_express_proxy.js), not the ML service directly.
// TODO(frontend): replace the plain markup with the real components / styling.

import { useState } from "react";

const API = process.env.REACT_APP_API_URL || "http://localhost:5000/api";

async function post(path, body) {
  const r = await fetch(`${API}${path}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  const data = await r.json();
  if (!r.ok) throw new Error(data.detail || "Something went wrong"); // 422 -> readable message
  return data;
}

export default function WattWiseDemo() {
  const [days, setDays] = useState("9.1, 8.7, 10.2, 9.8, 11.0, 10.5, 9.9");
  const [out, setOut] = useState(null);
  const [err, setErr] = useState("");

  async function run() {
    setErr("");
    try {
      const daily_kwh = days.split(",").map(Number);
      setOut(await post("/forecast/daily", { daily_kwh, home_type: "2bhk", has_smart_meter: false }));
    } catch (e) { setErr(e.message); }
  }

  return (
    <div>
      <label>Daily kWh, oldest first (7-28 values)</label>
      <input value={days} onChange={(e) => setDays(e.target.value)} />
      <button onClick={run}>Forecast</button>
      {err && <p style={{ color: "crimson" }}>{err}</p>}
      {out && (
        <div>
          <h3>Next 7 days: {out.forecast.next_7_days.kwh} kWh
            <small> (likely {out.forecast.next_7_days.range_80pct[0]}-{out.forecast.next_7_days.range_80pct[1]})</small></h3>
          <p>Next 30 days: {out.forecast.next_30_days.kwh} kWh = Rs {out.bill.estimated_bill_rs},
            {" "}{out.carbon.kg_co2} kg CO2</p>
          <p><b>{out.recommendation.title}</b>: {out.recommendation.message}</p>
          <p><small>{out.expected_savings_if_tips_followed.message}</small></p>
        </div>
      )}
    </div>
  );
}

// ---------------------------------------------------------------------------
// "Homes like yours" (under the monthly bill screen). Same bill units + 2 optional answers.
// ALWAYS show out.data_label on screen (it is based on simulated Pune homes).
// Style year_outlook rows by `source`: "your bill" (solid) vs "homes like yours (simulated)" (hatched/lighter).
export async function homesLikeYours(monthlyUnits, lastBillMonth, hasAc) {
  return post("/homes-like-yours", {
    monthly_units: monthlyUnits,          // oldest first, 1-12 bills
    last_bill_month: lastBillMonth,       // 1-12, or null = last month
    has_ac: hasAc,                        // true / false / null if unknown
    has_smart_meter: false,
  });
}
