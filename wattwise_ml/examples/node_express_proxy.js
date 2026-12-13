// WattWise: example Node.js (Express) backend that forwards requests to the ML service.
// The React app talks ONLY to this backend; the backend talks to the ML service.
//
//   npm install express
//   ML_URL=http://localhost:8000 node node_express_proxy.js
//
// Requires Node 18+ (built-in fetch). Endpoints mirror the ML service 1:1.
// TODO(backend): add auth, save each request/response to your DB (needed later for
// real peer averages and the /feedback loop), and real error logging.

const express = require("express");
const app = express();
app.use(express.json());

const ML_URL = process.env.ML_URL || "http://localhost:8000";
const PORT = process.env.PORT || 5000;

async function forward(path, body, res) {
  try {
    const r = await fetch(`${ML_URL}${path}`, {
      method: body ? "POST" : "GET",
      headers: { "Content-Type": "application/json" },
      body: body ? JSON.stringify(body) : undefined,
    });
    const data = await r.json();
    // 422 = bad user input; data.detail has a readable message to show in the form
    res.status(r.status).json(data);
  } catch (e) {
    res.status(503).json({ detail: "ML service is not reachable. Is it running?" });
  }
}

app.get("/api/meta", (req, res) => forward("/meta", null, res));
app.post("/api/bill", (req, res) => forward("/bill", req.body, res));
app.post("/api/forecast/daily", (req, res) => forward("/forecast/daily", req.body, res));
app.post("/api/homes-like-yours", (req, res) => forward("/homes-like-yours", req.body, res));

app.listen(PORT, () => console.log(`backend on :${PORT}, ML at ${ML_URL}`));
